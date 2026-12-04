"""Desktop shell: header, sidebar, tab router and the weekly loop.

    ┌──────────────────────────────────────────────────────────────┐
    │ ЭМПОРИУМ  «Кампания»   Неделя 3     150 000 ₽  [След. неделя]│
    ├──────────────┬──────────────────────────────┬───────────────┤
    │ ОСНОВНОЕ     │  ┌ вкладка (lazy build) ────┤ БЫСТРЫЙ     │
    │ ▸ Центр      │  │                            │ ДОСТУП      │
    │ ▸ Рынок      │  └───────────────────────────┤               │
    ├──────────────┴──────────────────────────────┴───────────────┤
    │ статус: слот, автосейв, версия, предупреждения                │
    └──────────────────────────────────────────────────────────────┘
"""
from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

from emporium_core import __version__
from emporium_core.project.desktop import preferences
from emporium_core.project.desktop.service import VENUES, Campaign, CampaignService, money
from emporium_core.project.ui import navigation
from emporium_core.project.ui import theme
from emporium_core.project.ui.theme import ACCENT, ACCENT_TEXT, DIM, MUTED, PANEL, PANEL_HI, TEXT
from emporium_core.project.ui.widgets import (
    Modal,
    Toast,
    icon_image,
)

SIDEBAR_WIDTH = 236
RIGHT_PANEL_WIDTH = 260


class TabView(ctk.CTkFrame):
    """Base class for a screen. `build` once, `refresh` on every state change."""

    icon = "dashboard"
    requires_campaign = True

    def __init__(self, master: tk.Misc, app: "EmporiumApp") -> None:
        super().__init__(master, fg_color=theme.BG)
        self.app = app
        self.t = app.theme
        self.built = False
        self.build()
        self.built = True

    def build(self) -> None:  # pragma: no cover - overridden
        ...

    def refresh(self) -> None:
        ...

    @property
    def campaign(self) -> Campaign | None:
        return self.app.service.campaign


class PlaceholderTab(TabView):
    """A tab that exists in the navigation but is not implemented yet."""

    def __init__(self, master: tk.Misc, app: "EmporiumApp", title: str, reason: str) -> None:
        self._title = title
        self._reason = reason
        super().__init__(master, app)

    def build(self) -> None:
        box = ctk.CTkFrame(self, fg_color=theme.BG)
        box.pack(fill="both", expand=True, padx=24, pady=24)
        ctk.CTkLabel(
            box, text=self._title, fg_color=theme.BG, text_color=TEXT, font=self.t.fonts.h1, anchor="w"
        ).pack(fill="x")
        ctk.CTkLabel(
            box, text=self._reason, fg_color=theme.BG, text_color=MUTED, font=self.t.fonts.body,
            anchor="w", justify="left", wraplength=560,
        ).pack(fill="x", pady=(10, 0))


# (group, tab id, title, icon) — the single copy lives in `navigation.py`, which
# mirrors the web client's `appNavigation.ts`; the four desktop-only pages follow.
NAVIGATION: list[tuple[str, list[tuple[str, str, str]]]] = [
    (group, list(tabs)) for group, tabs in navigation.NAVIGATION
] + [
    (
        "СИСТЕМА",
        [(tab.id, tab.title, tab.icon) for tab in navigation.EXTRA_TABS],
    )
]

GROUP_LABELS = [label for label, _ in NAVIGATION]
TAB_TITLES = {tab_id: title for _, tabs in NAVIGATION for tab_id, title, _ in tabs}
TAB_ICONS = {tab_id: icon for _, tabs in NAVIGATION for tab_id, _, icon in tabs}
TAB_GROUP = {tab_id: label for label, tabs in NAVIGATION for tab_id, _, _ in tabs}
TAB_COUNT = len(TAB_TITLES)


class EmporiumApp(ctk.CTk):
    requested_tab: str | None = None

    def __init__(self, service: CampaignService | None = None, start: bool = True) -> None:
        theme.enable_dpi_awareness()
        ctk.set_appearance_mode("dark")
        super().__init__()
        self.title("Эмпориум — Глобальный синдикат")
        self.configure(fg_color=theme.BG)
        self.minsize(1120, 720)
        self.geometry("1440x900")
        self._set_window_icon()

        self.theme = theme.Theme(self)
        self.service = service or CampaignService()
        self.views: dict[str, TabView] = {}
        self.active_tab: str | None = None
        self.settings = preferences.load_settings()
        self.window_state = preferences.load_window()
        self.autosave = self.settings.autosave
        self.sidebar_collapsed = self.settings.sidebar_collapsed
        # active base policies (PolicyTab edits this list; not yet part of Settings)
        self.policies: list[str] = []
        self._apply_window_state()
        self._last_autosave = 0.0
        self._weeks_since_autosave = 0
        self._nav_buttons: dict[str, ctk.CTkFrame] = {}
        self._nav_scroll: tk.Canvas | None = None

        self._build_shell()
        self.toast = Toast(self, self.theme)
        self._bind_keys()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.withdraw() if not start else None

        if start:
            self.start_session()

    def _warm_portraits(self, size: int = 96, loading=None) -> None:
        from emporium_core.project.ui import preload

        campaign = self.service.campaign
        if campaign is None:
            if loading is not None:
                loading.finish()
            return
        images = [c.image for c in campaign.market_pool[:40] + campaign.roster[:40] if getattr(c, "image", "")]
        if loading is None:
            preload.warm(images, size)
            return
        loading.run_preload(images, size=size, on_done=loading.finish)

    def start_session(self) -> None:
        """Show the loading screen, create a campaign if needed, open the dashboard."""
        from emporium_core.project.ui.loading import LoadingScreen

        loading = LoadingScreen(self, self.theme)
        loading.place(x=0, y=0, relwidth=1, relheight=1)
        loading.lift()
        self.update_idletasks()
        # show the window before any modal dialog: a dialog whose master is
        # withdrawn inherits the hidden state and never appears on screen
        if self.state() == "withdrawn":
            self.deiconify()

        if self.service.campaign is None:
            self.open_new_game()
            if self.service.campaign is None:  # the user chose «Выйти»
                loading.finish()
                return
        loading.set_progress(0.1, "Открытие вкладки…")
        self.show_tab(self.requested_tab or "dashboard")
        self._warm_portraits(loading=loading)

    def _apply_window_state(self) -> None:
        """Restore the size/position of the last session (see preferences.py)."""
        state = self.window_state
        self.geometry(state.geometry())
        if state.maximized:
            try:
                self.state("zoomed")
            except tk.TclError:  # not every Windows theme supports zoomed
                pass

    def _on_close(self) -> None:
        """Persist geometry and settings, flush an autosave, then close."""
        try:
            self._remember_window()
            preferences.save_settings(self.settings)
            if self.autosave and self.service.campaign is not None:
                self.service.save(self.service.slot or 1)
        finally:
            self.destroy()

    def _remember_window(self) -> None:
        try:
            maximized = self.state() == "zoomed"
            if not maximized:
                width, height = self.winfo_width(), self.winfo_height()
                x, y = self.winfo_rootx(), self.winfo_rooty()
                self.window_state = preferences.WindowState(
                    width=width, height=height, x=x, y=y, maximized=False
                ).normalized()
            else:
                self.window_state.maximized = True
            preferences.save_window(self.window_state)
            self.settings.sidebar_collapsed = self.sidebar_collapsed
        except (tk.TclError, ValueError):
            pass

    # -- shell -----------------------------------------------------------------
    def _set_window_icon(self) -> None:
        from emporium_core.project.ui.widgets import asset_root

        ico = asset_root() / "emporium.ico"
        if ico.is_file():
            try:
                self.iconbitmap(str(ico))
            except Exception:
                pass

    def _build_shell(self) -> None:
        t = self.theme
        self.header = ctk.CTkFrame(self, fg_color=theme.PANEL, corner_radius=0, height=int(58 * t.scale))
        self.header.pack(side="top", fill="x")
        self.header.pack_propagate(False)

        logo = ctk.CTkLabel(self.header, text="ЭМПОРИУМ", fg_color=theme.PANEL, text_color=ACCENT, font=t.fonts.h1)
        logo.pack(side="left", padx=(18, 10))
        ctk.CTkLabel(self.header, text="Глобальный синдикат", fg_color=theme.PANEL, text_color=MUTED, font=t.fonts.micro).pack(side="left")

        self.btn_next = ctk.CTkButton(self.header, text="Следующая неделя →", fg_color=theme.ACCENT_DIM,
                                      text_color="#1a1205", hover_color=theme.ACCENT, corner_radius=6,
                                      command=self.next_week)
        self.btn_next.pack(side="right", padx=16)
        self.lbl_delta = ctk.CTkLabel(self.header, text="", fg_color=theme.PANEL, text_color=MUTED, font=t.fonts.money)
        self.lbl_delta.pack(side="right", padx=10)
        self.lbl_funds = ctk.CTkLabel(self.header, text="", fg_color=theme.PANEL, text_color=ACCENT_TEXT, font=t.fonts.money_big)
        self.lbl_funds.pack(side="right", padx=10)
        self.lbl_period = ctk.CTkLabel(self.header, text="", fg_color=theme.PANEL, text_color=TEXT, font=t.fonts.body_b)
        self.lbl_period.pack(side="right", padx=14)
        self.lbl_campaign = ctk.CTkLabel(self.header, text="", fg_color=theme.PANEL, text_color=TEXT, font=t.fonts.h3)
        self.lbl_campaign.pack(side="left", padx=(18, 10))

        body = ctk.CTkFrame(self, fg_color=theme.BG)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=0, minsize=int(SIDEBAR_WIDTH * t.scale))
        body.columnconfigure(1, weight=1)
        body.columnconfigure(2, weight=0, minsize=int(RIGHT_PANEL_WIDTH * t.scale))
        body.rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(body, fg_color=theme.BG_DEEP, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self._build_sidebar()

        self.content = ctk.CTkFrame(body, fg_color=theme.BG)
        self.content.grid(row=0, column=1, sticky="nsew")

        self.right_panel = ctk.CTkFrame(body, fg_color=theme.BG_DEEP, corner_radius=0)
        self.right_panel.grid(row=0, column=2, sticky="nsew")
        self.right_panel.grid_propagate(False)
        self._build_right_panel()

        self.status = ctk.CTkFrame(self, fg_color=theme.PANEL, corner_radius=0, height=int(26 * t.scale))
        self.status.pack(side="bottom", fill="x")
        self.status.pack_propagate(False)
        self.lbl_status = ctk.CTkLabel(self.status, text="", fg_color=theme.PANEL, text_color=DIM, font=t.fonts.micro, anchor="w")
        self.lbl_status.pack(side="left", padx=12)
        self.lbl_warn = ctk.CTkLabel(self.status, text="", fg_color=theme.PANEL, text_color=ACCENT, font=t.fonts.micro, anchor="e")
        self.lbl_warn.pack(side="right", padx=12)

    def _build_sidebar(self) -> None:
        t = self.theme
        outer = ctk.CTkFrame(self.sidebar, fg_color=theme.BG_DEEP)
        outer.pack(fill="both", expand=True)

        canvas = tk.Canvas(outer, bg=theme.BG_DEEP, highlightthickness=0)
        bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        inner = ctk.CTkFrame(canvas, fg_color=theme.BG_DEEP)
        window = canvas.create_window((0, 0), anchor="nw", window=inner)
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))
        self._nav_scroll = canvas

        for group, tabs in NAVIGATION:
            ctk.CTkLabel(inner, text=group, fg_color=theme.BG_DEEP, text_color=DIM, font=t.fonts.micro_b, anchor="w").pack(
                fill="x", padx=16, pady=(12, 4)
            )
            for tab_id, title, icon in tabs:
                self._nav_buttons[tab_id] = self._nav_button(inner, tab_id, title, icon)

        ctk.CTkFrame(inner, fg_color=theme.BG_DEEP, height=16).pack()

    def _nav_button(self, parent: tk.Misc, tab_id: str, title: str, icon: str) -> ctk.CTkFrame:
        t = self.theme
        row = ctk.CTkFrame(parent, fg_color=theme.BG_DEEP, corner_radius=6, cursor="hand2")
        row.pack(fill="x", padx=8, pady=1)
        pic = icon_image(icon, int(18 * t.scale))
        badge = ctk.CTkLabel(row, text="", fg_color=theme.BG_DEEP, image=pic) if pic else ctk.CTkLabel(
            row, text="•", fg_color=theme.BG_DEEP, text_color=DIM
        )
        if pic:
            badge.image = pic  # keep the reference alive
        badge.pack(side="left", padx=(10, 8), pady=5)
        label = ctk.CTkLabel(row, text=title, fg_color=theme.BG_DEEP, text_color=MUTED, font=t.fonts.body, anchor="w")
        label.pack(side="left", fill="x", expand=True)
        for widget in (row, label, badge):
            widget.bind("<Button-1>", lambda _e, tid=tab_id: self.show_tab(tid))
            widget.bind("<Enter>", lambda _e, r=row: self._nav_hover(r, True))
            widget.bind("<Leave>", lambda _e, r=row: self._nav_hover(r, False))
        row.tab_id = tab_id  # type: ignore[attr-defined]
        row.label = label  # type: ignore[attr-defined]
        row.badge = badge  # type: ignore[attr-defined]
        return row  # type: ignore[return-value]

    def _nav_hover(self, row: ctk.CTkFrame, entering: bool) -> None:
        if getattr(row, "tab_id", None) == self.active_tab:
            return
        colour = PANEL if entering else theme.BG_DEEP
        for widget in (row, row.label, row.badge):  # type: ignore[attr-defined]
            widget.configure(fg_color=colour)

    def _mark_active(self, tab_id: str) -> None:
        for row in self._nav_buttons.values():
            active = row.tab_id == tab_id  # type: ignore[attr-defined]
            bg = PANEL_HI if active else theme.BG_DEEP
            for widget in (row, row.label, row.badge):  # type: ignore[attr-defined]
                widget.configure(fg_color=bg)
            row.label.configure(text_color=ACCENT_TEXT if active else MUTED)  # type: ignore[attr-defined]

    # -- routing ---------------------------------------------------------------
    def show_tab(self, tab_id: str) -> None:
        # Retired Flask-era names ("venue_pleasure_house", "auction", ...) still open
        # the web screen they were renamed to.
        tab_id = navigation.resolve(tab_id)
        if tab_id not in TAB_TITLES:
            return
        if self.active_tab == tab_id:
            self.refresh_all()
            return
        if self.active_tab and self.active_tab in self.views:
            self.views[self.active_tab].pack_forget()
        view = self.views.get(tab_id)
        if view is None:
            view = self._make_view(tab_id)
            self.views[tab_id] = view
        view.pack(fill="both", expand=True)
        self.active_tab = tab_id
        self._mark_active(tab_id)
        try:
            view.refresh()
        except Exception as exc:  # a tab bug must not kill the window
            Modal(self, self.theme, "Ошибка вкладки", f"{TAB_TITLES[tab_id]}: {exc}")
        self._sync_header()

    def _make_view(self, tab_id: str) -> TabView:
        from emporium_core.project.ui import tabs

        factory = tabs.REGISTRY.get(tab_id)
        if factory is not None:
            return factory(self.content, self)
        return PlaceholderTab(self.content, self, TAB_TITLES[tab_id], tabs.REASONS.get(tab_id, "Вкладка в разработке."))

    # -- header / status -------------------------------------------------------
    def _sync_header(self) -> None:
        campaign = self.service.campaign
        if campaign is None:
            self.lbl_campaign.configure(text="")
            self.lbl_period.configure(text="")
            self.lbl_funds.configure(text="")
            self.lbl_delta.configure(text="")
            self.lbl_status.configure(text=f"v{__version__} · нет кампании")
            return
        self.lbl_campaign.configure(text=f"«{campaign.name}»")
        self.lbl_period.configure(text=f"Неделя {campaign.week}")
        self.lbl_funds.configure(text=money(campaign.funds), text_color=ACCENT_TEXT if campaign.funds > 0 else theme.RED)
        report = campaign.last_report()
        if report:
            colour = theme.GREEN if report.net >= 0 else theme.RED
            sign = "+" if report.net >= 0 else "−"
            self.lbl_delta.configure(text=f"{sign}{money(abs(report.net))}/нед", text_color=colour)
        else:
            self.lbl_delta.configure(text="—", text_color=MUTED)
        slot = f"слот {self.service.slot}" if self.service.slot else "слот не выбран"
        saved = time.strftime("%H:%M", time.localtime(self._last_autosave)) if self._last_autosave else "—"
        self.lbl_status.configure(text=f"v{__version__} · {slot} · автосейв {saved}")
        warnings = [f"«{name}»: {campaign.free_slots(key)} мест" for key, (name, _) in VENUES.items()
                    if campaign.free_slots(key) == 0]
        self.lbl_warn.configure(text="; ".join(warnings))

    def _build_right_panel(self) -> None:
        t = self.theme
        outer = ctk.CTkFrame(self.right_panel, fg_color=theme.BG_DEEP)
        outer.pack(fill="both", expand=True)

        ctk.CTkLabel(outer, text="БЫСТРЫЙ ДОСТУП", fg_color=theme.BG_DEEP, text_color=DIM,
                     font=t.fonts.micro_b, anchor="w").pack(fill="x", padx=16, pady=(12, 8))

        actions = [
            ("Следующая неделя", self.next_week),
            ("Сохранить", self.save_current),
            ("Новая кампания", self.open_new_game),
            ("Настройки", lambda: self.show_tab("settings")),
        ]
        for title, command in actions:
            btn = ctk.CTkButton(outer, text=title, fg_color=theme.PANEL, text_color=TEXT,
                                hover_color=theme.PANEL_HI, corner_radius=6, command=command)
            btn.pack(fill="x", padx=16, pady=3)

        ctk.CTkFrame(outer, fg_color=theme.BG_DEEP, height=1).pack(fill="x", padx=16, pady=10)

        ctk.CTkLabel(outer, text="КАМПАНИЯ", fg_color=theme.BG_DEEP, text_color=DIM,
                     font=t.fonts.micro_b, anchor="w").pack(fill="x", padx=16, pady=(8, 4))
        self.lbl_r_week = ctk.CTkLabel(outer, text="", fg_color=theme.BG_DEEP, text_color=TEXT,
                                       font=t.fonts.body_b, anchor="w")
        self.lbl_r_week.pack(fill="x", padx=16)
        self.lbl_r_funds = ctk.CTkLabel(outer, text="", fg_color=theme.BG_DEEP, text_color=ACCENT_TEXT,
                                        font=t.fonts.money, anchor="w")
        self.lbl_r_funds.pack(fill="x", padx=16, pady=(2, 10))

        ctk.CTkFrame(outer, fg_color=theme.BG_DEEP).pack(fill="both", expand=True)

        ctk.CTkLabel(outer, text=f"v{__version__}", fg_color=theme.BG_DEEP, text_color=MUTED,
                     font=t.fonts.micro, anchor="w").pack(fill="x", padx=16, pady=(0, 12))

    def _sync_right_panel(self) -> None:
        campaign = self.service.campaign
        if campaign is None:
            self.lbl_r_week.configure(text="—")
            self.lbl_r_funds.configure(text="—")
            return
        self.lbl_r_week.configure(text=f"Неделя {campaign.week}")
        self.lbl_r_funds.configure(text=money(campaign.funds), text_color=ACCENT_TEXT if campaign.funds > 0 else theme.RED)

    def refresh_all(self) -> None:
        self._sync_header()
        self._sync_right_panel()
        if self.active_tab and self.active_tab in self.views:
            try:
                self.views[self.active_tab].refresh()
            except Exception as exc:
                self.toast.show(f"Ошибка обновления: {exc}", theme.RED)

    # -- actions ---------------------------------------------------------------
    def next_week(self) -> None:
        if self.service.campaign is None:
            return
        report = self.service.next_week()
        # Autosave every N weeks (Settings tab); slot 1 is the autosave slot.
        self._weeks_since_autosave += 1
        every = max(1, int(self.settings.autosave_every_weeks or 1))
        if self.autosave and self._weeks_since_autosave >= every:
            slot = self.service.slot or 1
            ok, _ = self.service.save(slot)
            if ok:
                self._last_autosave = time.time()
                self._weeks_since_autosave = 0
        self.refresh_all()
        sign = "+" if report.net >= 0 else "−"
        Modal(
            self,
            self.theme,
            f"Отчёт недели {report.week}",
            "\n".join(
                [
                    *(f"Доход · {k}: {money(v)}" for k, v in report.revenue_rows()),
                    *(f"Расход · {k}: −{money(v)}" for k, v in report.expense_rows()),
                    "",
                    f"Итог: {sign}{money(abs(report.net))}",
                    f"Казна: {money(report.treasury_after)}",
                ]
            ),
        )

    def open_new_game(self) -> None:
        from emporium_core.project.ui import dialogs as dialogs_module

        if dialogs_module.AUTO_NEW_GAME is not None:
            name, difficulty = dialogs_module.AUTO_NEW_GAME
            self._create_campaign(name, difficulty)
            return

        dialog = dialogs_module.NewGameDialog(self, self.theme)
        self.wait_window(dialog)
        if dialog.result == ("quit", "quit"):
            self.destroy()
            return
        if dialog.result:
            name, difficulty = dialog.result
            self._create_campaign(name, difficulty)

    def _create_campaign(self, name: str, difficulty: str) -> None:
        self.service.new_game(name, difficulty)
        self.views.clear()
        self.active_tab = None
        self.refresh_all()
        if self.autosave:
            self.service.save(1)
            self._last_autosave = time.time()
        self.show_tab(self.requested_tab or "dashboard")
        self.toast.show(f"Кампания «{name}» создана", theme.GREEN)

    def _bind_keys(self) -> None:
        self.bind("<Control-n>", lambda _e: self.open_new_game())
        self.bind("<Control-s>", lambda _e: self.save_current())
        self.bind("<Control-Return>", lambda _e: self.next_week())
        self.bind("<Control-b>", lambda _e: self._toggle_sidebar())
        self.bind("<F5>", lambda _e: self.refresh_all())

    def save_current(self) -> None:
        if self.service.campaign is None:
            return
        ok, message = self.service.save(self.service.slot or 1)
        self._last_autosave = time.time() if ok else self._last_autosave
        self._sync_header()
        self.toast.show(message, theme.GREEN if ok else theme.RED)

    def _toggle_sidebar(self) -> None:
        self.sidebar_collapsed = not self.sidebar_collapsed
        if self.sidebar_collapsed:
            self.sidebar.configure(width=8)
            self.sidebar.grid_propagate(False)
            for child in self.sidebar.winfo_children():
                child.pack_forget()
        else:
            for child in self.sidebar.winfo_children():
                child.pack(fill="both", expand=True)
            self.sidebar.configure(width=int(SIDEBAR_WIDTH * self.theme.scale))


def run(service: CampaignService | None = None) -> int:
    app = EmporiumApp(service)
    try:
        app.mainloop()
    finally:
        # `mainloop` can return without the window-manager close handler.
        app._remember_window()
        preferences.save_settings(app.settings)
    return 0
