"""Dialogs: new campaign editor, slot picker and confirmations."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from emporium_core.project.desktop.service import DIFFICULTIES
from emporium_core.project.ui import theme
from emporium_core.project.ui.theme import BORDER, MUTED, PANEL, TEXT

# `main.py --smoke` sets this so the smoke run never opens a modal dialog.
AUTO_NEW_GAME: tuple[str, str] | None = None


def auto_new_game() -> bool:
    return AUTO_NEW_GAME is not None


class _BaseDialog(tk.Toplevel):
    def __init__(self, master: tk.Misc, theme_obj: theme.Theme, title: str) -> None:
        super().__init__(master)
        self.t = theme_obj
        self.title(title)
        self.configure(bg=theme.BG, padx=22, pady=18)
        self.resizable(False, False)
        self.transient(master)
        self.result = None
        tk.Label(self, text=title, bg=theme.BG, fg=TEXT, font=theme_obj.fonts.h1, anchor="w").pack(fill="x")
        self.body = tk.Frame(self, bg=theme.BG)
        self.body.pack(fill="both", expand=True, pady=(12, 16))
        self.buttons = tk.Frame(self, bg=theme.BG)
        self.buttons.pack(fill="x")
        self.bind("<Escape>", lambda _e: self._cancel())

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    def _centre(self, master: tk.Misc) -> None:
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_rooty() + (master.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.grab_set()
        self.focus_force()

    def _choose(self, option: str) -> None:
        """Pick a slot and close (used by the dialog buttons)."""
        self.result = option
        self.destroy()


class NewGameDialog(_BaseDialog):
    def __init__(self, master: tk.Misc, theme_obj: theme.Theme) -> None:
        super().__init__(master, theme_obj, "Новая кампания")
        t = theme_obj
        tk.Label(self.body, text="Название кампании", bg=theme.BG, fg=MUTED, font=t.fonts.micro_b, anchor="w").pack(fill="x")
        self.name_var = tk.StringVar(value="Синдикат «Новый рассвет»")
        entry = ttk.Entry(self.body, textvariable=self.name_var, width=36, font=t.fonts.body)
        entry.pack(fill="x", pady=(4, 14))
        entry.focus_set()

        tk.Label(self.body, text="Сложность", bg=theme.BG, fg=MUTED, font=t.fonts.micro_b, anchor="w").pack(fill="x")
        self.difficulty = tk.StringVar(value="medium")
        row = tk.Frame(self.body, bg=theme.BG)
        row.pack(fill="x", pady=(4, 6))
        self._hints: dict[str, tk.Label] = {}
        for key, (label, funds) in DIFFICULTIES.items():
            ttk.Radiobutton(
                row, text=f"{label} · {funds:,.0f} ₽".replace(",", " "), value=key, variable=self.difficulty,
                command=self._update_hint,
            ).pack(side="left", padx=(0, 12))
        self.hint = tk.Label(self.body, text="", bg=theme.BG, fg=MUTED, font=t.fonts.micro, anchor="w")
        self.hint.pack(fill="x", pady=(6, 0))

        self.error = tk.Label(self.body, text="", bg=theme.BG, fg=theme.RED, font=t.fonts.micro, anchor="w")
        self.error.pack(fill="x")

        ttk.Button(self.buttons, text="Отмена", style="Ghost.TButton", command=self._cancel).pack(side="right", padx=(8, 0))
        ttk.Button(self.buttons, text="Начать", style="Primary.TButton", command=self._accept).pack(side="right")
        ttk.Button(self.buttons, text="Выйти", style="Ghost.TButton",
                   command=lambda: self._choose("quit")).pack(side="left")
        self.protocol("WM_DELETE_WINDOW", self._choose_quit)
        self.bind("<Return>", lambda _e: self._accept())
        self._update_hint()
        self._centre(master)

    def _choose_quit(self) -> None:
        self.result = ("quit", "quit")
        self.destroy()

    def _update_hint(self) -> None:
        label, funds = DIFFICULTIES[self.difficulty.get()]
        self.hint.configure(text=f"Стартовый капитал: {funds:,.0f} ₽".replace(",", " "))

    def _accept(self) -> None:
        name = self.name_var.get().strip()
        if not name:
            self.error.configure(text="Введите название кампании")
            return
        if len(name) > 48:
            self.error.configure(text="Название — не длиннее 48 символов")
            return
        self.result = (name, self.difficulty.get())
        self.destroy()


class SaveDialog(_BaseDialog):
    """Pick a slot to save into (existing slots ask for confirmation)."""

    def __init__(self, master: tk.Misc, theme_obj: theme.Theme, slots: list[dict], action: str = "Сохранить") -> None:
        super().__init__(master, theme_obj, "Сохранения")
        t = theme_obj
        self.action = action
        frame = tk.Frame(self.body, bg=theme.BG)
        frame.pack(fill="both", expand=True)
        self.selected = tk.IntVar(value=1)
        for info in slots:
            row = tk.Frame(frame, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
            row.pack(fill="x", pady=3)
            ttk.Radiobutton(row, value=info["slot"], variable=self.selected).pack(side="left", padx=(8, 6), pady=8)
            title = f"Слот {info['slot']:02d}"
            detail = (
                f"{info.get('name', '—')} · неделя {info.get('week', 0)} · "
                f"{info.get('funds', 0):,.0f} ₽".replace(",", " ")
                if not info.get("empty")
                else "пусто"
            )
            box = tk.Frame(row, bg=PANEL)
            box.pack(side="left", fill="x", expand=True)
            tk.Label(box, text=title, bg=PANEL, fg=TEXT, font=t.fonts.body_b, anchor="w").pack(fill="x")
            tk.Label(box, text=detail, bg=PANEL, fg=MUTED, font=t.fonts.micro, anchor="w").pack(fill="x")
        ttk.Button(self.buttons, text="Отмена", style="Ghost.TButton", command=self._cancel).pack(side="right", padx=(8, 0))
        ttk.Button(self.buttons, text=self.action, style="Primary.TButton", command=self._accept).pack(side="right")
        self._centre(master)

    def _accept(self) -> None:
        self.result = self.selected.get()
        self.destroy()
