"""Reusable Kivy primitives for the mobile client.

Everything is drawn from the theme tokens instead of Kivy's default skins, so
cards, buttons and the navigation bar match the desktop palette.
"""
from __future__ import annotations

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from mobile import theme


# -- text helpers -------------------------------------------------------------
def _bind_width(label: Label) -> Label:
    """Keep ``text_size`` in sync with the widget width so text wraps."""
    label.text_size = (0, None)
    label.bind(width=lambda inst, width: setattr(inst, "text_size", (max(0, width), None)))
    return label


def micro(text: str, color=theme.MUTED) -> Label:
    return _bind_width(
        Label(
            text=text.upper(),
            font_size=theme.SIZE_MICRO,
            bold=True,
            color=color,
            size_hint_y=None,
            height=dp(15),
            halign="left",
            valign="middle",
        )
    )


def heading(text: str, size=None, color=theme.TEXT) -> Label:
    return _bind_width(
        Label(
            text=text,
            font_size=size or theme.SIZE_H1,
            bold=True,
            color=color,
            size_hint_y=None,
            height=dp(30),
            halign="left",
            shorten=True,
            shorten_from="right",
            valign="middle",
        )
    )


def body(text: str, color=theme.TEXT, size=None) -> Label:
    label = _bind_width(
        Label(
            text=text,
            font_size=size or theme.SIZE_BODY,
            color=color,
            halign="left",
            valign="top",
            size_hint_y=None,
            markup=False,
        )
    )
    label.bind(texture_size=lambda inst, value: setattr(inst, "height", value[1]))
    return label


def caption(text: str, color=theme.DIM) -> Label:
    return body(text, color=color, size=theme.SIZE_SMALL)


def money_label(text: str, color=theme.TEXT, size=None) -> Label:
    return Label(
        text=text,
        font_size=size or theme.SIZE_HERO,
        bold=True,
        color=color,
        size_hint_y=None,
        height=dp(42),
        halign="left",
        valign="middle",
    )


# -- containers ---------------------------------------------------------------
class Panel(BoxLayout):
    """Rounded card with a hairline border; grows with its children."""

    def __init__(self, bg=theme.PANEL, border=theme.HAIRLINE, radius=theme.RADIUS_CARD,
                 pad=dp(14), spacing=dp(6), **kwargs):
        kwargs.setdefault("orientation", "vertical")
        kwargs.setdefault("size_hint_y", None)
        super().__init__(padding=[pad, pad, pad, pad], spacing=spacing, **kwargs)
        self._has_border = border is not None
        with self.canvas.before:
            self._border_color = Color(*(border or (0, 0, 0, 0)))
            self._border_rect = RoundedRectangle(radius=[radius])
            self._fill_color = Color(*bg)
            self._fill_rect = RoundedRectangle(radius=[radius])
        self.bind(pos=self._sync, size=self._sync)
        self.bind(minimum_height=self.setter("height"))
        Clock.schedule_once(lambda *_: self._sync(), 0)

    def _sync(self, *_):
        self._border_rect.pos = self.pos
        self._border_rect.size = self.size
        inset = 1 if self._has_border else 0
        self._fill_rect.pos = (self.x + inset, self.y + inset)
        self._fill_rect.size = (max(1, self.width - inset * 2), max(1, self.height - inset * 2))

    def set_bg(self, color):
        self._fill_color.rgba = color


class Divider(Widget):
    def __init__(self, color=theme.HAIRLINE, **kwargs):
        super().__init__(size_hint_y=None, height=dp(1), **kwargs)
        with self.canvas.before:
            self._color = Color(*color)
            self._rect = Rectangle()
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size


class Bar(Widget):
    """Thin progress track used for venue occupancy."""

    def __init__(self, value: float = 0.0, color=theme.ACCENT, track=theme.PANEL_HI,
                 height=dp(6), **kwargs):
        super().__init__(size_hint_y=None, height=height, **kwargs)
        self.value = max(0.0, min(1.0, float(value or 0)))
        with self.canvas.before:
            self._track_ref = Color(*track)
            self._track = RoundedRectangle(radius=[height / 2])
            self._color_ref = Color(*color)
            self._fill = RoundedRectangle(radius=[height / 2])
        self.bind(pos=self._sync, size=self._sync)

    def set_value(self, value: float):
        self.value = max(0.0, min(1.0, float(value or 0)))
        self._sync()

    def _sync(self, *_):
        self._track.pos = self.pos
        self._track.size = self.size
        self._fill.pos = self.pos
        self._fill.size = (max(0.0, self.width * self.value), self.height)


class Pill(Label):
    """Small status badge."""

    def __init__(self, text: str, fg=theme.ACCENT, bg=theme.ACCENT_SOFT, size=None, **kwargs):
        super().__init__(
            text=text,
            font_size=size or theme.SIZE_MICRO,
            bold=True,
            color=fg,
            size_hint=(None, None),
            halign="center",
            valign="middle",
            **kwargs,
        )
        with self.canvas.before:
            self._color = Color(*bg)
            self._rect = RoundedRectangle(radius=[dp(9)])
        self.bind(pos=self._sync)
        self.bind(texture_size=self._fit)
        Clock.schedule_once(lambda *_: self._fit(), 0)

    def _fit(self, *_):
        texture = self.texture_size
        self.size = (texture[0] + dp(14), max(dp(22), texture[1] + dp(6)))

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size


class Avatar(FloatLayout):
    """Initials badge — no portrait files needed, works for every profile."""

    def __init__(self, name: str, size=dp(46), **kwargs):
        super().__init__(size_hint=(None, None), size=(size, size), **kwargs)
        color = theme.author_color(name)
        with self.canvas.before:
            self._color = Color(*color)
            self._circle = Ellipse()
        self.bind(pos=self._sync, size=self._sync)
        label = Label(
            text=theme.initials(name),
            font_size=dp(size * 0.34),
            bold=True,
            color=theme.INK,
            size_hint=(None, None),
        )
        label.bind(texture_size=lambda inst, value: setattr(inst, "size", value))
        self.add_widget(label)
        self.bind(pos=lambda *_: self._center(label), size=lambda *_: self._center(label))
        Clock.schedule_once(lambda *_: self._center(label), 0)
        self._label = label

    def _center(self, label):
        label.pos = (
            self.center_x - label.width / 2,
            self.center_y - label.height / 2,
        )

    def _sync(self, *_):
        self._circle.pos = self.pos
        self._circle.size = self.size


# -- buttons ------------------------------------------------------------------
_PALETTES = {
    "primary": (theme.ACCENT, theme.ACCENT, theme.INK),
    "ghost": (theme.PANEL, theme.HAIRLINE, theme.TEXT),
    "soft": (theme.PANEL_HI, theme.PANEL_HI, theme.TEXT),
    "danger": (theme.RED_SOFT, (0.42, 0.16, 0.18, 1.0), theme.RED),
}


class TapButton(ButtonBehavior, BoxLayout):
    """Rounded button that keeps working when disabled.

    The class is not called ``ActionButton`` on purpose: Kivy ships a
    ``style.kv`` rule for that name, which would try to apply
    ``background_normal`` to a BoxLayout.
    """

    def __init__(self, text: str, on_action=None, kind="primary", height=dp(48),
                 enabled=True, font_size=None, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=height, **kwargs)
        self._kind = kind
        self._enabled = bool(enabled)
        self._on_action = on_action
        self._pressed = False
        pad = [dp(10), 0, dp(10), 0]
        self.padding = pad
        self._label = Label(
            text=text,
            font_size=font_size or theme.SIZE_BODY,
            bold=True,
            color=theme.TEXT,
            halign="center",
            valign="middle",
        )
        self._label.bind(size=lambda inst, value: setattr(inst, "text_size", (value[0], None)))
        self.add_widget(self._label)
        with self.canvas.before:
            self._border_color = Color(0, 0, 0, 0)
            self._border_rect = RoundedRectangle(radius=[theme.RADIUS_BUTTON])
            self._fill_color = Color(*theme.PANEL)
            self._fill_rect = RoundedRectangle(radius=[theme.RADIUS_BUTTON])
        self.bind(pos=self._sync, size=self._sync)
        self._paint()

    # ButtonBehavior hooks
    def on_press(self):
        self._pressed = True
        self._paint()

    def on_release(self):
        self._pressed = False
        self._paint()
        if self._enabled and self._on_action is not None:
            self._on_action()

    # state
    def set_enabled(self, enabled: bool):
        self._enabled = bool(enabled)
        self._paint()

    def set_text(self, text: str):
        self._label.text = text

    def _palette(self):
        if not self._enabled:
            return theme.PANEL, theme.HAIRLINE, theme.DIM
        fill, border, fg = _PALETTES.get(self._kind, _PALETTES["primary"])
        if self._pressed:
            if self._kind == "primary":
                fill, fg = theme.ACCENT_TEXT, theme.INK
            else:
                fill = theme.PANEL_HI
        return fill, border, fg

    def _paint(self):
        fill, border, fg = self._palette()
        self._fill_color.rgba = fill
        self._border_color.rgba = border
        self._label.color = fg

    def _sync(self, *_):
        self._border_rect.pos = self.pos
        self._border_rect.size = self.size
        self._fill_rect.pos = (self.x + 1, self.y + 1)
        self._fill_rect.size = (max(1, self.width - 2), max(1, self.height - 2))


# The screens import this name; the class itself must not collide with Kivy's
# own ``ActionButton`` style rule (see ``TapButton``).
ActionButton = TapButton


class RowButton(ButtonBehavior, BoxLayout):
    """List row: title, optional subtitle, right-hand value and a chevron."""

    def __init__(self, title: str, subtitle: str = "", right: str = "", on_action=None,
                 chevron: bool = True, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(56), **kwargs)
        self._on_action = on_action
        self.padding = [0, dp(4), 0, dp(4)]
        self.spacing = dp(10)
        text = BoxLayout(orientation="vertical", spacing=dp(1))
        text.add_widget(body(title, size=theme.SIZE_H2))
        if subtitle:
            text.add_widget(caption(subtitle))
        self.add_widget(text)
        if right:
            self.add_widget(
                Label(
                    text=right,
                    font_size=theme.SIZE_SMALL,
                    color=theme.MUTED,
                    size_hint_x=None,
                    width=dp(96),
                    halign="right",
                    valign="middle",
                    text_size=(dp(96), None),
                )
            )
        if chevron:
            self.add_widget(
                Label(
                    text="›",
                    font_size=dp(22),
                    color=theme.DIM,
                    size_hint_x=None,
                    width=dp(16),
                )
            )
        if on_action is not None:
            self.bind(on_release=lambda *_: on_action())


# -- navigation ---------------------------------------------------------------
class NavItem(BoxLayout):
    def __init__(self, key: str, label: str, on_select, **kwargs):
        super().__init__(orientation="vertical", size_hint_x=1, **kwargs)
        with self.canvas.before:
            self._indicator_color = Color(0, 0, 0, 0)
            self._indicator = Rectangle()
        self.bind(pos=self._sync, size=self._sync)
        self._button = _FlatButton(text=label)
        self._button.bind(on_release=lambda *_: on_select(key))
        self.add_widget(self._button)
        self.key = key

    def _sync(self, *_):
        self._indicator.pos = (self.x + dp(18), self.top - dp(2))
        self._indicator.size = (max(0, self.width - dp(36)), dp(2))

    def set_active(self, active: bool):
        self._indicator_color.rgba = theme.ACCENT if active else (0, 0, 0, 0)
        self._button.color = theme.ACCENT if active else theme.MUTED
        self._button.bold = active


class _FlatButton(ButtonBehavior, Label):
    def __init__(self, text: str, **kwargs):
        super().__init__(
            text=text,
            font_size=dp(10.5),
            color=theme.MUTED,
            size_hint_y=None,
            height=dp(56),
            halign="center",
            valign="middle",
            **kwargs,
        )


class NavBar(BoxLayout):
    ITEMS = (
        ("dashboard", "Штаб"),
        ("roster", "Кадры"),
        ("venues", "Заведения"),
        ("finances", "Касса"),
        ("more", "Ещё"),
    )

    def __init__(self, on_select, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=theme.NAV_HEIGHT,
            padding=[dp(4), 0, dp(4), 0],
            **kwargs,
        )
        with self.canvas.before:
            self._bg = Color(*theme.BG_DEEP)
            self._rect = Rectangle()
            self._line = Color(*theme.HAIRLINE)
            self._top = Rectangle()
        self.bind(pos=self._sync, size=self._sync)
        self.items = {}
        for key, label in self.ITEMS:
            item = NavItem(key, label, on_select)
            self.items[key] = item
            self.add_widget(item)

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._top.pos = (self.x, self.top - dp(1))
        self._top.size = (self.width, dp(1))

    def set_active(self, key: str):
        for item_key, item in self.items.items():
            item.set_active(item_key == key)

    def set_visible(self, visible: bool):
        self.opacity = 1 if visible else 0
        self.height = theme.NAV_HEIGHT if visible else 0
        self.disabled = not visible


# -- feedback -----------------------------------------------------------------
class Toast(Label):
    def __init__(self, **kwargs):
        super().__init__(
            text="",
            opacity=0,
            font_size=theme.SIZE_SMALL,
            color=theme.TEXT,
            size_hint=(None, None),
            halign="center",
            valign="middle",
            markup=False,
            **kwargs,
        )
        with self.canvas.before:
            self._color = Color(*theme.PANEL_HI)
            self._rect = RoundedRectangle(radius=[dp(12)])
        self.bind(pos=self._sync)
        self.bind(texture_size=lambda *_: self._fit())

    def show(self, text: str, seconds: float = 2.4):
        self.text = text
        self.text_size = (min(Window.width - dp(56), dp(330)), None)
        self.texture_update()
        self._fit()
        self.opacity = 1
        Clock.unschedule(self._hide)
        Clock.schedule_once(self._hide, seconds)

    def _fit(self, *_):
        texture = self.texture_size
        self.size = (texture[0] + dp(28), texture[1] + dp(18))

    def _hide(self, *_):
        self.opacity = 0

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size


# -- screen shell -------------------------------------------------------------
class ScreenBase(Screen):
    route = ""

    def __init__(self, app, **kwargs):
        super().__init__(name=self.route, **kwargs)
        self.app = app
        self.service = app.service
        with self.canvas.before:
            self._bg_color = Color(*theme.BG)
            self._bg = Rectangle()
        self.bind(pos=self._sync_bg, size=self._sync_bg)
        self.scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(2),
            bar_color=theme.HAIRLINE,
            bar_inactive_color=theme.PANEL_HI,
        )
        self.body = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=theme.GAP,
            padding=[theme.PAD_SCREEN, dp(8), theme.PAD_SCREEN, dp(28)],
        )
        self.body.bind(minimum_height=self.body.setter("height"))
        self.scroll.add_widget(self.body)
        self.add_widget(self.scroll)

    def _sync_bg(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size

    # content helpers
    def refresh(self):
        self.body.clear_widgets()

    def on_enter(self, *args):
        self.refresh()

    def add(self, *widgets):
        for widget in widgets:
            self.body.add_widget(widget)

    def header(self, title: str, subtitle: str = "", right: Widget | None = None):
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(62), spacing=dp(10))
        text = BoxLayout(orientation="vertical", spacing=dp(2))
        text.add_widget(heading(title, size=theme.SIZE_H1))
        if subtitle:
            line = Label(
                text=subtitle,
                font_size=theme.SIZE_SMALL,
                color=theme.MUTED,
                halign="left",
                valign="middle",
                size_hint_y=None,
                height=dp(18),
                shorten=True,
                shorten_from="right",
            )
            line.bind(width=lambda inst, width: setattr(inst, "text_size", (max(0, width), None)))
            text.add_widget(line)
        row.add_widget(text)
        if right is not None:
            right.size_hint_x = None
            row.add_widget(right)
        self.add(row)
        return row

    def empty(self, title: str, text: str, action_label: str = "", on_action=None):
        panel = Panel(bg=theme.PANEL, pad=dp(20), spacing=dp(8))
        panel.add_widget(heading(title, size=theme.SIZE_H2))
        panel.add_widget(body(text, theme.MUTED))
        if action_label:
            panel.add_widget(
                ActionButton(action_label, on_action, kind="primary", height=dp(44))
            )
        self.add(panel)
        return panel


def row_line(label_text: str, value_text: str, color=theme.TEXT, size=None,
             value_color=None) -> BoxLayout:
    """One line of a financial breakdown: label on the left, amount on the right."""
    row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(26), spacing=dp(8))
    left = Label(
        text=label_text,
        font_size=size or theme.SIZE_SMALL,
        color=color,
        halign="left",
        valign="middle",
        shorten=True,
        shorten_from="right",
    )
    left.bind(width=lambda inst, width: setattr(inst, "text_size", (max(0, width), None)))
    right = Label(
        text=value_text,
        font_size=size or theme.SIZE_SMALL,
        bold=True,
        color=value_color or color,
        halign="right",
        valign="middle",
        size_hint_x=None,
        width=dp(122),
    )
    right.bind(width=lambda inst, width: setattr(inst, "text_size", (width, None)))
    row.add_widget(left)
    row.add_widget(right)
    return row


def stat_pair(label_left: str, value_left: str, label_right: str, value_right: str,
              color_left=theme.TEXT, color_right=theme.TEXT) -> BoxLayout:
    """Two mini statistics side by side inside a card."""
    row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(46), spacing=dp(10))
    for caption_text, value_text, color in (
        (label_left, value_left, color_left),
        (label_right, value_right, color_right),
    ):
        column = BoxLayout(orientation="vertical", spacing=dp(1))
        column.add_widget(micro(caption_text))
        column.add_widget(
            Label(
                text=value_text,
                font_size=theme.SIZE_H2,
                bold=True,
                color=color,
                size_hint_y=None,
                height=dp(24),
                halign="left",
                valign="middle",
                text_size=(dp(140), None),
            )
        )
        row.add_widget(column)
    return row
