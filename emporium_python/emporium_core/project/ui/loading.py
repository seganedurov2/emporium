# -*- coding: utf-8 -*-
"""Loading / splash screen shown right after the exe opens.

The screen is a full-window overlay packed on top of the shell while the
campaign is created and the portrait cache is warmed in the background. It
draws the Emporium wordmark, a progress bar and a status line, then removes
itself once the first screen is ready.

Usage::

    loading = LoadingScreen(app, app.theme)
    loading.pack(fill="both", expand=True)
    ...
    loading.run_preload(images, size=96, on_done=loading.finish)
"""
from __future__ import annotations

import threading
import tkinter as tk

import customtkinter as ctk

from emporium_core import __version__
from emporium_core.project.ui import theme
from emporium_core.project.ui.theme import ACCENT, BG, DIM, MUTED, PANEL


class LoadingScreen(ctk.CTkFrame):
    """Full-window splash with a progress bar and status text."""

    def __init__(self, master: tk.Misc, theme_obj: theme.Theme) -> None:
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.t = theme_obj
        self._thread: threading.Thread | None = None
        self._finished = False

        box = ctk.CTkFrame(self, fg_color=BG)
        box.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            box, text="ЭМПОРИУМ", fg_color=BG, text_color=ACCENT, font=self.t.fonts.h1,
        ).pack(pady=(0, 2))
        ctk.CTkLabel(
            box, text="Глобальный синдикат", fg_color=BG, text_color=MUTED, font=self.t.fonts.micro,
        ).pack(pady=(0, 28))

        self._bar = ctk.CTkProgressBar(box, width=320, height=8, corner_radius=4,
                                       progress_color=ACCENT, fg_color=PANEL)
        self._bar.pack(pady=(0, 12))
        self._bar.set(0.0)

        self._status = ctk.CTkLabel(
            box, text="Инициализация…", fg_color=BG, text_color=DIM, font=self.t.fonts.body,
        )
        self._status.pack(pady=(0, 18))

        ctk.CTkLabel(
            box, text=f"v{__version__}", fg_color=BG, text_color=DIM, font=self.t.fonts.micro,
        ).pack()

    # -- progress --------------------------------------------------------------
    def set_progress(self, value: float, text: str | None = None) -> None:
        """Update the bar (0..1) and status line from any thread."""
        if self._finished:
            return
        if threading.current_thread() is threading.main_thread():
            self._apply(value, text)
        else:
            self.after(0, lambda: self._apply(value, text))

    def _apply(self, value: float, text: str | None) -> None:
        if self._finished:
            return
        try:
            self._bar.set(max(0.0, min(1.0, value)))
            if text:
                self._status.configure(text=text)
        except tk.TclError:
            pass

    # -- preload driver --------------------------------------------------------
    def run_preload(self, images, size: int = 96, on_done=None) -> None:
        """Warm the portrait cache in the background, updating the bar."""
        from emporium_core.project.ui import preload

        unique = [p for p in (images or []) if p]
        if not unique:
            self.set_progress(1.0, "Готово")
            if on_done is not None:
                self.after(200, on_done)
            return

        total = len(unique)

        def progress(done: int, _total: int) -> None:
            self.set_progress(done / total if total else 1.0, f"Загрузка портретов… {done}/{total}")

        def finished(_done: int, _total: int) -> None:
            self.set_progress(1.0, "Готово")
            if on_done is not None:
                self.after(250, on_done)

        self.set_progress(0.0, "Загрузка портретов…")
        self._thread = preload.warm(unique, size, on_done=finished, on_progress=progress)

    # -- teardown --------------------------------------------------------------
    def finish(self) -> None:
        """Remove the overlay and reveal the shell underneath."""
        if self._finished:
            return
        self._finished = True
        try:
            self.destroy()
        except tk.TclError:
            pass