"""Tk/CTk widgets for the Emporium desktop client (Windows 11 style).

Canvas-based on purpose: Tk has no border radius, and a `Canvas` is the only way
to get the rounded cards the web build uses. Widgets are CustomTkinter where
possible so they follow the Windows 11 dark theme automatically.
"""
from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Any, Callable, Iterable, Sequence

import customtkinter as ctk

from emporium_core.project.ui import theme
from emporium_core.project.ui.theme import (
    ACCENT,
    BORDER,
    GREEN,
    MUTED,
    PANEL_HI,
    TEXT,
    Theme,
)

# --- image cache --------------------------------------------------------------
_PHOTO_CACHE: dict[tuple[str, int, int], Any] = {}
_MISSING: set[str] = set()
_INDEX: dict[Path, Path] | None = None

from emporium_core.project.ui import portrait_cache

try:  # Pillow is required for portraits but the UI must open without it
    from PIL import Image, ImageDraw, ImageTk

    PIL_OK = True
except Exception:  # pragma: no cover - Pillow ships with the exe
    PIL_OK = False


def asset_root() -> Path:
    """`assets/` next to the package, next to the exe, or `_internal/assets` when frozen."""
    import sys

    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        base = Path(getattr(sys, "_MEIPASS", exe_dir))
        for candidate in (
            base / "assets",
            base / "_internal" / "assets",
            exe_dir / "assets",
            exe_dir / "_internal" / "assets",
        ):
            if candidate.is_dir():
                return candidate
    # widgets.py lives in <root>/emporium_core/project/ui/ → root is parents[3]
    return Path(__file__).resolve().parents[3] / "assets"


def portrait_path(image: str | None) -> Path | None:
    """Map a portrait reference from the save (`/portraits/x/y.webp`) to disk.

    Missing files are searched once: the asset walk is cached, so a roster with a
    broken reference does not stat the disk on every redraw.
    """
    if not image:
        return None
    rel = image.replace("\\", "/").lstrip("/")
    if rel.startswith("portraits/"):
        rel = rel[len("portraits/"):]
    if rel in _MISSING:
        return None
    root = asset_root() / "portraits"
    direct = root / rel
    candidates: list[Path | None] = [_indexed(direct), direct]
    if direct.suffix.lower() == ".webp":
        jpg = direct.with_suffix(".jpg")
        candidates.insert(1, _indexed(jpg) or jpg)
    for candidate in candidates:
        if candidate is not None and candidate.is_file():
            return candidate
    _MISSING.add(rel)
    return None


def _portrait_index() -> dict[Path, Path]:
    """case-insensitive lookup: saves may say `.webp` while the build ships `.jpg`."""
    global _INDEX
    if _INDEX is None:
        root = asset_root() / "portraits"
        _INDEX = {}
        if root.is_dir():
            for path in root.rglob("*"):
                if path.is_file():
                    _INDEX.setdefault(path, path)
                    _INDEX.setdefault(Path(str(path).lower()), path)
    return _INDEX


def _indexed(path: Path) -> Path | None:
    index = _portrait_index()
    return index.get(path) or index.get(Path(str(path).lower()))


def photo(path: Path | None, size: int) -> Any:
    """Cached PhotoImage for a portrait: precomputed variant first, then decode."""
    if not PIL_OK or path is None:
        return None
    key = (str(path), size, size)
    cached = _PHOTO_CACHE.get(key)
    if cached is not None:
        if not isinstance(cached, Image.Image):
            return cached
        try:
            result = ImageTk.PhotoImage(cached)
        except Exception:
            return None
        _PHOTO_CACHE[key] = result
        return result
    if str(path) in _MISSING:
        return None
    try:
        variant = portrait_cache.avatar_path(path, size)
        if variant.is_file():
            with Image.open(variant) as img:
                result = ImageTk.PhotoImage(img)
        else:
            result = ImageTk.PhotoImage(_render_avatar(path, size))
    except Exception:
        _MISSING.add(str(path))
        return None
    _PHOTO_CACHE[key] = result
    return result


def _render_avatar(path: Path, size: int) -> Image.Image:
    """Square crop + rounded mask, kept as an RGBA image (no disk write)."""
    with Image.open(path) as img:
        img = img.convert("RGB")
        width, height = img.size
        side = min(width, height)
        left = (width - side) // 2
        top = max(0, int((height - side) * 0.10))
        img = img.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 8, fill=255)
        frame = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        frame.paste(img, (0, 0), mask)
        return frame


def icon_image(name: str, size: int = 18) -> Any:
    path = asset_root() / "icons" / f"{name}.png"
    if not path.is_file():
        return None
    return photo(path, size)


def initials(name: str) -> str:
    parts = [p for p in name.replace(".", " ").split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][:1] + parts[1][:1]).upper()


_GENDER_RING = {"women": "#f472b6", "men": "#60a5fa", "trans": "#c084fc"}


class Avatar(ctk.CTkCanvas):
    """Square portrait with an initials fallback and a sex-coloured ring."""

    def __init__(self, master: tk.Misc, theme_obj: Theme, size: int = 96, **kw) -> None:
        self.t = theme_obj
        px = int(size * theme_obj.scale)
        super().__init__(
            master,
            width=px,
            height=px,
            bg=kw.pop("bg", theme.BG),
            highlightthickness=0,
            **kw,
        )
        self._size = px
        self._photo = None
        self._text_id = None
        self._ring_id = None

    def set(self, image: str | None, name: str, gender: str = "women") -> None:
        self.delete("all")
        self._ring_id = self.create_rectangle(
            0, 0, self._size - 1, self._size - 1,
            outline=_GENDER_RING.get(gender, BORDER),
            width=max(1, self._size // 48),
        )
        pic = photo(portrait_path(image), self._size)
        if pic is not None:
            self._photo = pic
            self.create_image(0, 0, anchor="nw", image=pic)
            return
        self.create_rectangle(0, 0, self._size, self._size, fill=PANEL_HI, outline="")
        font = (self.t.fonts.h2[0], max(9, int(self._size * 0.30)), "bold")
        self.create_text(self._size // 2, self._size // 2, text=initials(name), fill=ACCENT, font=font)


class Card(ctk.CTkFrame):
    """Panel with an optional title row and a body (optionally scrollable).

    Layout: the title is packed FIRST, then the body; otherwise the body (which
    is packed `expand=True`) swallows the whole card and the title ends up drawn
    under the content — that was the "heading at the bottom" bug.
    """

    def __init__(
        self,
        master: tk.Misc,
        theme_obj: Theme,
        title: str = "",
        subtitle: str = "",
        badge: str = "",
        pad: int = 14,
        scroll: bool = False,
    ) -> None:
        pad_px = int(pad * theme_obj.scale)
        super().__init__(master, fg_color=theme.BG, corner_radius=theme.RADIUS, border_width=1, border_color=theme.BORDER)
        self.t = theme_obj
        self._pad = pad_px
        self._scroll = scroll

        self.shell = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0)
        self.shell.pack(fill="both", expand=True)

        self.header = ctk.CTkFrame(self.shell, fg_color=theme.BG)
        self.title_label = ctk.CTkLabel(
            self.header, text=title, fg_color=theme.BG, text_color=TEXT, font=theme_obj.fonts.h2, anchor="w"
        )
        self.subtitle_label = ctk.CTkLabel(
            self.header, text=subtitle, fg_color=theme.BG, text_color=MUTED, font=theme_obj.fonts.micro, anchor="w"
        )
        self.badge_label = ctk.CTkLabel(
            self.header, text=badge, fg_color=theme.ACCENT_BG, text_color=ACCENT, font=theme_obj.fonts.micro_b, padx=8, pady=2
        )
        if title or subtitle or badge:
            self.header.pack(fill="x", padx=self._pad, pady=(self._pad - 4, 0))
            if title:
                self.title_label.pack(side="left")
            if subtitle:
                self.subtitle_label.pack(side="left", padx=8)
            if badge:
                self.badge_label.pack(side="right")

        if scroll:
            holder = ctk.CTkFrame(self.shell, fg_color=theme.BG)
            holder.pack(fill="both", expand=True, padx=(self._pad - 2, 0), pady=(4, self._pad - 4))
            self.canvas = tk.Canvas(holder, bg=theme.BG, highlightthickness=0)
            bar = ctk.CTkScrollbar(holder, orientation="vertical", command=self.canvas.yview)
            self.canvas.configure(yscrollcommand=bar.set)
            bar.pack(side="right", fill="y")
            self.canvas.pack(side="left", fill="both", expand=True)
            self.content = ctk.CTkFrame(self.canvas, fg_color=theme.BG)
            self._window = self.canvas.create_window((0, 0), anchor="nw", window=self.content)
            self.content.bind(
                "<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            )
            self.canvas.bind(
                "<Configure>", lambda e: self.canvas.itemconfigure(self._window, width=e.width)
            )
            self.canvas.bind(
                "<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-e.delta / 120), "units")
            )
        else:
            self.canvas = None
            self.content = ctk.CTkFrame(self.shell, fg_color=theme.BG)
            self.content.pack(fill="both", expand=True, padx=self._pad, pady=(6, self._pad))

    # -- content --------------------------------------------------------------
    def set_title(self, title: str, subtitle: str = "") -> None:
        self.title_label.configure(text=title)
        self.subtitle_label.configure(text=subtitle)


class StatTile(ctk.CTkFrame):
    """One KPI: micro label, big value, optional delta line."""

    def __init__(self, master: tk.Misc, theme_obj: Theme, label: str, value: str, delta: str = "", tone: str = "") -> None:
        super().__init__(master, fg_color=theme.CARD, corner_radius=theme.RADIUS, border_width=1, border_color=theme.BORDER)
        label_fg = tone or MUTED
        ctk.CTkLabel(
            self, text=label.upper(), fg_color=theme.CARD, text_color=label_fg,
            font=theme_obj.fonts.micro_b, anchor="w",
        ).pack(fill="x", padx=12, pady=(8, 0))
        self.value = ctk.CTkLabel(
            self, text=value, fg_color=theme.CARD, text_color=TEXT,
            font=theme_obj.fonts.money_big, anchor="w",
        )
        self.value.pack(fill="x", padx=12, pady=(4, 0))
        self.delta = ctk.CTkLabel(
            self, text=delta, fg_color=theme.CARD, text_color=MUTED,
            font=theme_obj.fonts.micro, anchor="w",
        )
        if delta:
            self.delta.pack(fill="x", padx=12, pady=(2, 8))

    def update_value(self, value: str, delta: str = "", delta_colour: str = MUTED) -> None:
        self.value.configure(text=value)
        if delta:
            self.delta.configure(text=delta, text_color=delta_colour)


class DataTable(ctk.CTkFrame):
    """Treeview with sortable headers and an optional row click handler.

    CustomTkinter has no native Treeview, so a styled ttk.Treeview is used
    inside a CTkFrame with the dark palette applied.
    """

    def __init__(
        self,
        master: tk.Misc,
        theme_obj: Theme,
        columns: Sequence[tuple[str, str, int]],
        on_select: Callable[[str], None] | None = None,
        height: int = 14,
    ) -> None:
        super().__init__(master, fg_color=theme.BG, corner_radius=theme.RADIUS, border_width=1, border_color=theme.BORDER)
        self.t = theme_obj
        self.columns = columns
        self.on_select = on_select
        self._rows: list[list[str]] = []
        self._sort_col: str | None = None
        self._sort_desc = False

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Dark.Treeview",
            background=theme.CARD,
            fieldbackground=theme.CARD,
            foreground=theme.TEXT,
            rowheight=int(theme.ROW_HEIGHT * theme_obj.scale),
            borderwidth=0,
            font=theme_obj.fonts.body,
        )
        style.configure(
            "Dark.Treeview.Heading",
            background=theme.PANEL,
            foreground=theme.MUTED,
            relief="flat",
            font=theme_obj.fonts.micro_b,
        )
        style.map(
            "Dark.Treeview",
            background=[("selected", theme.ACCENT_BG)],
            foreground=[("selected", theme.ACCENT_TEXT)],
        )

        self.tree = ttk.Treeview(
            self, columns=[c[0] for c in columns], show="headings", height=height, style="Dark.Treeview"
        )
        for key, title, width in columns:
            self.tree.heading(key, text=title, command=lambda k=key: self.sort_by(k))
            self.tree.column(key, width=int(width * theme_obj.scale), anchor="w", stretch=True)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.tag_configure("odd", background=theme.PANEL)
        self.tree.tag_configure("even", background=theme.CARD)
        self.tree.tag_configure("muted", foreground=theme.MUTED)

        bar = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        bar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=bar.set)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        if on_select:
            self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _on_select(self, _event) -> None:
        selection = self.tree.selection()
        if selection and self.on_select:
            self.on_select(selection[0])

    def set_rows(self, rows: Iterable[Sequence[str]]) -> None:
        self.tree.delete(*self.tree.get_children())
        self._rows = [list(map(str, row)) for row in rows]
        for index, row in enumerate(self._rows):
            iid = f"r{index}"
            self.tree.insert(
                "", "end", iid=iid, values=tuple(row),
                tags=("odd" if index % 2 else "even",),
            )

    def sort_by(self, key: str) -> None:
        index = [c[0] for c in self.columns].index(key)
        reverse = self._sort_desc if self._sort_col == key else False
        self._sort_col, self._sort_desc = key, not reverse

        def sort_key(row: list[str]) -> Any:
            value = row[index]
            cleaned = value.replace(" ", "").replace("₽", "").replace("%", "").replace(",", ".")
            try:
                return (0, float(cleaned))
            except ValueError:
                return (1, value.lower())

        self.set_rows(sorted(self._rows, key=sort_key, reverse=reverse))


class Pager(ctk.CTkFrame):
    """`‹ 1 / N ›` control, 8 items per page like the web roster."""

    def __init__(self, master: tk.Misc, theme_obj: Theme, on_change: Callable[[int], None], per_page: int = 8) -> None:
        super().__init__(master, fg_color=theme.BG)
        self.t = theme_obj
        self.on_change = on_change
        self.per_page = per_page
        self.page = 1
        self.pages = 1
        self.prev = ctk.CTkButton(
            self, text="‹", fg_color=theme.PANEL, text_color=TEXT,
            width=36, height=32, corner_radius=6, command=lambda: self.goto(self.page - 1),
        )
        self.next = ctk.CTkButton(
            self, text="›", fg_color=theme.PANEL, text_color=TEXT,
            width=36, height=32, corner_radius=6, command=lambda: self.goto(self.page + 1),
        )
        self.label = ctk.CTkLabel(self, text="", fg_color=theme.BG, text_color=MUTED, font=theme_obj.fonts.micro)
        self.prev.pack(side="left", padx=(0, 4))
        self.label.pack(side="left", padx=8)
        self.next.pack(side="left", padx=(4, 0))

    def configure_pages(self, total_items: int) -> None:
        self.pages = max(1, (total_items + self.per_page - 1) // self.per_page)
        self.goto(min(self.page, self.pages), notify=False)
        self._render()

    def goto(self, page: int, notify: bool = True) -> None:
        self.page = max(1, min(page, self.pages))
        self._render()
        if notify:
            self.on_change(self.page)

    def slice(self, items: list) -> list:
        start = (self.page - 1) * self.per_page
        return items[start:start + self.per_page]

    def _render(self) -> None:
        self.label.configure(text=f"{self.page} / {self.pages}")
        self.prev.configure(state="disabled" if self.page <= 1 else "normal")
        self.next.configure(state="disabled" if self.page >= self.pages else "normal")


class Toast(ctk.CTkFrame):
    """Bottom-right transient message."""

    def __init__(self, master: tk.Misc, theme_obj: Theme) -> None:
        super().__init__(master, fg_color=theme.PANEL_HI, border_width=1, border_color=theme.ACCENT, corner_radius=theme.RADIUS)
        self.t = theme_obj
        self.label = ctk.CTkLabel(
            self, text="", fg_color=theme.PANEL_HI, text_color=TEXT, font=theme_obj.fonts.body, padx=14, pady=8
        )
        self.label.pack()
        self._after: str | None = None

    def show(self, message: str, tone: str = "") -> None:
        self.label.configure(text=message, text_color=tone or TEXT)
        self.place(relx=0.99, rely=0.98, anchor="se")
        self.lift()
        if self._after:
            self.after_cancel(self._after)
        self._after = self.after(3200, self.place_forget)


class Modal(ctk.CTkToplevel):
    """Small dark dialog with a title, message and buttons."""

    def __init__(
        self,
        master: tk.Misc,
        theme_obj: Theme,
        title: str,
        message: str,
        buttons: Sequence[tuple[str, Callable[[], None], str]] = (),
    ) -> None:
        super().__init__(master)
        self.t = theme_obj
        self.title(title)
        self.configure(fg_color=theme.BG)
        self.resizable(False, False)
        ctk.CTkLabel(
            self, text=title, fg_color=theme.BG, text_color=TEXT, font=theme_obj.fonts.h2, anchor="w"
        ).pack(fill="x", padx=20, pady=(16, 4))
        ctk.CTkLabel(
            self, text=message, fg_color=theme.BG, text_color=MUTED, font=theme_obj.fonts.body,
            anchor="w", justify="left", wraplength=420,
        ).pack(fill="x", padx=20, pady=(0, 14))
        row = ctk.CTkFrame(self, fg_color=theme.BG)
        row.pack(fill="x", padx=20, pady=(0, 16))
        btns = buttons or (("OK", self.destroy, "Primary.TButton"),)
        for label, command, style_name in reversed(list(btns)):
            ctk.CTkButton(row, text=label, fg_color=theme.ACCENT_DIM, text_color="#1a1205",
                          hover_color=theme.ACCENT, corner_radius=6, command=command).pack(side="right", padx=(8, 0))
        self.bind("<Escape>", lambda _e: self.destroy())
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_rooty() + (master.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.grab_set()

    @classmethod
    def confirm(cls, master: tk.Misc, theme_obj: Theme, title: str, message: str, on_yes: Callable[[], None]) -> None:
        modal = cls(master, theme_obj, title, message)

        def yes() -> None:
            modal.destroy()
            on_yes()

        row = modal.winfo_children()[-1]
        ctk.CTkButton(row, text="Отмена", fg_color=theme.PANEL, text_color=TEXT,
                      hover_color=theme.PANEL_HI, corner_radius=6, command=modal.destroy).pack(side="right", padx=(8, 0))
        ctk.CTkButton(row, text="Да", fg_color=theme.ACCENT_DIM, text_color="#1a1205",
                      hover_color=theme.ACCENT, corner_radius=6, command=yes).pack(side="right")
        return modal


def progress_bar(master: tk.Misc, theme_obj: Theme, value: float, maximum: float = 100.0, colour: str = GREEN) -> tk.Canvas:
    """Thin rounded progress bar drawn on a canvas."""
    width = int(120 * theme_obj.scale)
    height = max(6, int(6 * theme_obj.scale))
    canvas = tk.Canvas(master, width=width, height=height, bg=theme.CARD, highlightthickness=0)
    canvas.create_rectangle(0, 0, width, height, fill=theme.PANEL_HI, outline="")
    ratio = max(0.0, min(1.0, value / maximum if maximum else 0))
    canvas.create_rectangle(0, 0, int(width * ratio), height, fill=colour, outline="")
    return canvas
